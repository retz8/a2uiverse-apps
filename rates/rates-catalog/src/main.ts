/**
 * rates-catalog — Florin's catalog, made as custom elements in Angular on Spartan UI.
 *
 * Florin's one Angular application is made when this module loads, with no root component: it
 * holds the injector every element is made in. The CDK's position builder is replaced so a
 * connected overlay opens beside its trigger.
 */
import {OverlayPositionBuilder} from '@angular/cdk/overlay';
import {createApplication} from '@angular/platform-browser';
import {createCatalog} from './catalog';
import {InlineOverlayPositionBuilder} from './overlay';

const application = await createApplication({
  providers: [{provide: OverlayPositionBuilder, useClass: InlineOverlayPositionBuilder}],
});

export const CATALOG = createCatalog(application.injector);
export {CATALOG_ID} from './catalog-id';

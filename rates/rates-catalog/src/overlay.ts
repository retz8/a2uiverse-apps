import {Injectable} from '@angular/core';
import {
  type FlexibleConnectedPositionStrategy,
  type FlexibleConnectedPositionStrategyOrigin,
  OverlayPositionBuilder,
} from '@angular/cdk/overlay';

/**
 * The CDK's position builder with every connected overlay inserted in the DOM right after its
 * trigger, as the CDK's `withPopoverLocation('inline')` has it, so the select's list opens inside
 * the fragment that holds the select. The overlay is still drawn in the top layer, as a native
 * popover; a browser without the Popover API takes the CDK's container under `document.body`.
 */
@Injectable()
export class InlineOverlayPositionBuilder extends OverlayPositionBuilder {
  override flexibleConnectedTo(
    origin: FlexibleConnectedPositionStrategyOrigin,
  ): FlexibleConnectedPositionStrategy {
    return super.flexibleConnectedTo(origin).withPopoverLocation('inline');
  }
}
